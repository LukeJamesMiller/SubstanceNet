# Row 42 — Census Building Permits Survey

| Field | Finding |
|---|---|
| Row | 42 in [`protocols/candidate_sources.md`](../../../protocols/candidate_sources.md). |
| Source | Census Building Permits Survey. The [Census Bureau program][program] publishes new privately owned residential construction authorized by building or zoning permits. It does not measure completed housing. |
| Official pages | [Program][program], [about][about], [definitions][definitions], [methodology][methods], [frequently asked questions][faqs], [monthly release page][current], [historical tables][history], [schedule][schedule], [annual release][annual], [announcements][news], [file server][fileroot], [county files][county], [Island Areas files][islands], [county layout][layout], [2025 coverage notes][footnotes], and [state and county map][map]. Exact request addresses, UTC times, statuses, lengths and hashes are in the [request records](evidence/). |
| Routes | **Bulk files:** the [Bureau file server][fileroot] publishes annual `coYYYYa.txt`, monthly `coYYMMc.txt` and year-to-date `coYYMMy.txt` [county files][county]. The [Island Areas directory][islands] is separate and lists Puerto Rico municipio detail for 2022 and 2023 in the [announcements][news]. **Interactive:** the [Bureau's map page][map] embeds a Tableau annual view. The Census wrapper worked; the embedded host and export were not requested. No unique data are established there. **API:** no documented Building Permits Survey county API was identified in the [program's route listing][program]. The [developer-page lead][apilead] returned HTTP 404 and does not establish an API. |
| Barrier | **Bulk:** none for the [county file][sample]. The request needed no key, sign-in, consent, signed agreement, payment or manual action. The [Island Areas file listing][islands] is public. **Interactive:** none stated on the [map wrapper][map]; the embedded service's terms and export barrier are not verified. **API:** not stated; no verified service at the [developer lead][apilead]. |
| Terms files | See [policy and robots evidence](#policy-and-robots-evidence). The existing Census Bureau open-data, citation and robots texts apply to the same Census Bureau program and file-server hosts. The [annual page][annual] and [county directory][county] did not state file-specific redistribution conditions. No agreement was accepted. |
| Terms result | **Bulk passes, ordinary attribution.** The [Open Government page][open] says, “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” The [announcements][news] say, “As of October 2016, Building Permits data are available free of charge.” Embedded service and API reuse not established; no data requested from those routes. The separate [Census Data API terms][apiterms] include an indemnity condition; they were not accepted or relied on. |
| Automated access | The [website robots][webrobots] wildcard says `Disallow: /search-results.html`; that path was not requested. The [file-server robots][filerobots] has named-agent rules only; none match SubstanceNet. The [Bureau policies][policy], [annual page][annual] and [county directory][county] are silent on automated requests to the county files. No embedded Tableau request was made. |
| Attribution wording | The [citation page][cite] says, “Use the suggested citation if one is provided with the publication, data, code, or tool.” No file-specific wording is stated on the [annual page][annual] or in the [sample header][sample]. Cite U.S. Census Bureau, Building Permits Survey, release and file; preserve source footnotes and do not imply endorsement. |
| Test fetch | [2025 final county text GET][sample], 2026-12-03T03:45:01.406575+00:00, HTTP 200, `text/plain` comma-delimited, 375,314 bytes. [Original bytes](evidence/sample.body); [provenance](evidence/sample.json); SHA-256 `5d523b1ff172c886ee7f2bc770c82c8c5470b5aaaec5f63441a18c621c80b30e`. A separate [2015 county file][preceding] header check at 2026-12-03T03:45:48.100808+00:00 returned HTTP 200, `text/plain`, 368,984 advertised bytes, and `Last-Modified` September 30, 2016. [Headers](evidence/preceding.json); no body. No bulk snapshot was attempted. |
| Native geography | County or county equivalent aggregated from permit-issuing offices, using separate two-character state FIPS and three-character county FIPS fields in the [sample][sample]. The [announcements][news] describe adoption of Connecticut's nine councils of governments and the Alaska Valdez-Cordova split starting with January 2023 data. The 2025 sample contains the nine planning regions and Chugach Census Area. It does not contain Copper River Census Area or Valdez-Cordova. The exact comprehensive boundary vintage for each annual file is not stated on the [annual page][annual]. The [coverage notes][footnotes] describe issuing jurisdictions that can cover parts of multiple counties. |
| Area covered | The [2025 tested file][sample] has 3,029 distinct state/county pairs across 50 states and the District of Columbia, with no territory rows. This is not a full legal county roster. The [methodology][methods] excludes areas that require no permits or zoning authorization for this construction. The [about page][about] says Puerto Rico and U.S. territories are collected separately and excluded from national estimates. The [Island Areas directory][islands] lists 2022–2025 annual files. Census confirms 2022 detail for the 78 Puerto Rico municipios, 2023 municipio detail added May 1, 2025, and first inclusion of American Samoa in the Island Areas text file in the 2025 release [announcements][news]. Exact island-file coverage and observation levels beyond those notices were not checked. |
| Native time step | Calendar year for the named [annual county product][annual]. The [methodology][methods] also documents monthly, year-to-date, and cumulative files. The [sample][sample] reports buildings, housing units and permit valuation for four structure-size groups, with separate overall and reported-only blocks. The [about page][about] says reported-only values exclude imputation. |
| First and last period | The [about page][about] dates Bureau monthly and annual statistics to 1959; it does not date the first county-specific product. The [county directory][county] lists annual county files for 1990–2025 with no missing year. The [announcements][news] identify 2025 as final, released May 14, 2026. |
| Collection period held | All nine county reference years 2017–2025 are listed. See [release inventory](#release-inventory). The latest annual county edition evidenced before January 2017 is the 2015 file, with a September 30, 2016 server timestamp verified by [HEAD][preceding]. Its original release date was not found. The 2016 annual file is also listed with a May 4, 2017 modification date; it is distinct from 2016 monthly/YTD data and is not the pre-January 2017 annual edition. The [county directory][county] lists November 2016 monthly/YTD files with December 2016 timestamps, but the candidate specifies annual. |
| Release schedule | The [schedule][schedule] says final annual files are normally released on the first workday of May following the reference year. The [announcements][news] give May 14, 2026 for the 2025 final release. A separate October 2016 announcement concerned the start of free access. Preliminary monthly estimates at U.S./region level normally appear on the 12th workday of the next month; county monthly estimates are published with the revised U.S./region release on the 17th workday. |
| Revisions | The [about page][about] distinguishes final annual estimates from the preliminary national and regional monthly release and from county monthly and revised year-to-date estimates. The [2022 county notice][correction] records a June 15, 2023 re-upload adding four missing counties. The [announcements][news] document further unscheduled 2022 replacement on May 1, 2024 for late data and corrections, including corrected New York City borough counts. Final is not a guarantee that a file has never changed. Do not use December YTD as the final annual release. |
| History kept | The [county directory][county] keeps one annual filename for each reference year 1990–2025 and monthly/YTD editions. The [announcements][news] say files may be replaced, as in 2022. No retrieval of superseded versions or guarantee of immutable annual files was established. |
| Suppression | The [about page][about] says, “Because building permits are public records, local area data can be published without any confidentiality concerns.” No confidentiality suppression marker is stated in the inspected [methodology][methods]. In the [2025 text sample][sample], all 24 measurement columns are unsigned decimal strings and 248 rows have published `0` across all four overall unit fields. A county absent from the file is not a published zero; no general absence-to-value rule is verified. |
| Definition breaks | The [announcements][news] describe: January 2022 switch from representative to cut-off monthly sample and imputation for places not surveyed monthly, affecting comparability of substate monthly counts; January 2023 switch from fixed 2014 universe to annual updates, plus Connecticut and Alaska county-equivalent changes; January 2025 monthly imputation factors changed from regions to a mix of divisions and large states. The [methodology][methods] documents how monthly inputs and annual reports enter annual estimates. No reprocessing of earlier county geography is inferred. |
| Size | The nine [annual county files][county] list 3,265 KiB in total (about 3.2 MiB, using rounded server sizes). The 2025 file is largest by displayed size (367 KiB); the [sample][sample] gives 375,314 actual bytes. The [2015 preceding file][preceding] adds 368,984 advertised bytes. The four [Island Areas files][islands] add about 37 KiB, based on rounded listings. This does not estimate the separate monthly, map or auxiliary products. |
| Rate limits | No numeric limit is stated for the passing file route in the [Bureau policies][policy], [county listing][county] or applicable [robots text][filerobots]. The probe spaced requests and did not test limits. |
| Needs from Luke | None for the [county file route][county]. No account, key, additional terms consent or manual work is indicated for that route. |
| Result | **Ready by official file route.** The [final 2025 file][sample] returned actual county observations. Read the [unresolved checks](#checks-and-technical-follow-up) before collecting other years. No permission or manual action is indicated by the failed documentation leads. |

## Policy and robots evidence

Reused the [row 38 Census policy determination](../../row_38/research_20261203T022819Z-35c5d659_7b3dd73e37cb/record.md#policy-and-robots-evidence) on the same Census Bureau and file-server hosts. No page in this table was fetched again. The Census Data API terms are a separate policy, not acceptance on this route. They say, “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” No verified API-only coverage was found.

| Evidence | Address | UTC | SHA-256 |
|---|---|---|---|
| [Agency policies](../../row_01/evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [Open Government](../../row_01/evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [Open Data](../../row_01/evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [Citation guidance](../../row_01/evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [Website robots](../../row_01/evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [File-server robots](../../row_01/evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [API terms](../../row_02/evidence/api-terms.html) | <https://www.census.gov/data/developers/about/terms-of-service.html> | 2026-12-02T21:53:35+00:00 | `7c64ac73ad63906ef277ce604822596794200f5dbc97dfb9bbb93228fb10459e` |

## Release inventory

Each canonical county annual text file is independently listed in the [county directory][county]. Directory times are server modification dates, not original release dates; only dates in the [announcements][news] or [2022 correction notice][correction] are cited as original release dates. Availability of a listed filename is not evidence of every version originally available during the collection period.

| Reference year | Official county file | Listed modification date | Rounded size | Confirmed original release date |
|---|---|---|---:|---|
| 2015 | [co2015a.txt][preceding] | 2016-09-30 | 360 KiB | Not stated |
| 2016 | [co2016a.txt](https://www2.census.gov/econ/bps/County/co2016a.txt) | 2017-05-04 | 361 KiB | Not stated |
| 2017 | [co2017a.txt](https://www2.census.gov/econ/bps/County/co2017a.txt) | 2018-05-03 | 358 KiB | 2018-05-01 |
| 2018 | [co2018a.txt](https://www2.census.gov/econ/bps/County/co2018a.txt) | 2019-06-20 | 358 KiB | Not stated |
| 2019 | [co2019a.txt](https://www2.census.gov/econ/bps/County/co2019a.txt) | 2020-05-01 | 360 KiB | 2020-05-01 |
| 2020 | [co2020a.txt](https://www2.census.gov/econ/bps/County/co2020a.txt) | 2021-05-03 | 361 KiB | 2021-05-03 |
| 2021 | [co2021a.txt](https://www2.census.gov/econ/bps/County/co2021a.txt) | 2022-04-27 | 363 KiB | 2022-05-02 |
| 2022 | [co2022a.txt](https://www2.census.gov/econ/bps/County/co2022a.txt) | 2024-04-25 | 366 KiB | 2023-05-01; revised 2023-06-15 and 2024-05-01 |
| 2023 | [co2023a.txt](https://www2.census.gov/econ/bps/County/co2023a.txt) | 2024-04-25 | 366 KiB | 2024-05-01 |
| 2024 | [co2024a.txt](https://www2.census.gov/econ/bps/County/co2024a.txt) | 2025-05-01 | 366 KiB | 2025-05-01 |
| 2025 | [co2025a.txt][sample] | 2026-05-14 | 367 KiB | 2026-05-14 |

## Checks and technical follow-up

- The [probe](probe.py) made 24 bounded requests. The [short program address](evidence/program.json) returned HTTP 302 to the official [program page](evidence/index.json), which returned 200. The guessed [historical subdirectory](evidence/historical.json) and [developer address](evidence/apis.json) returned HTTP 404. The [program-linked historical page](evidence/history.json) worked. The other 21 requests returned HTTP 200, including the successful 2015 HEAD. Two initial local setup probes failed: `python` was unavailable, and `pdftotext` was not installed. The access program runs with `python3`; the PDF body was preserved and its signature verified, but its text was not extracted. No redirects were followed automatically. No credentials or cookies were used.
- The unchanged [2025 test file](evidence/sample.body) contains two header rows, a spacer line and 3,029 annual county records, each with 30 fields. No duplicate state/county pair was found. In Autauga County, Alabama (`01`,`001`), the overall units are `200` in one-unit structures and `0` in each other size group. Leading zeros were preserved in the check. There are 1,319 rows with different overall versus reported-only blocks across the count and valuation fields. The [coverage workbook](evidence/footnotes.body) passed ZIP integrity and showed notes about permit systems that cover parts of neighboring counties.
- The read-only [validator](validate.py) checks the 24 nonempty cited record fields, all request provenance and body hashes, size limits, seven reused policy hashes, annual file listing continuity, edition notice, county record counts and schema, workbook integrity and configured credential signatures. Workbook members are scanned decompressed. No configured credential signature was found in importable artifacts. The scan is not a claim that no arbitrary string could be a credential.
- If selected, verify older release dates from dated Census notices, county roster and boundary vintage for each year, the layout's marker definitions, and the level and coverage of the separate Island Areas observations. Document any original-versus-revised version availability. Do not replace absent counties with zeros or conflate the annual and monthly files. These are technical and documentation limitations under approved ordinary attribution, not requests for an owner ruling.

[program]: https://www.census.gov/construction/bps/index.html
[about]: https://www.census.gov/construction/bps/about.html
[definitions]: https://www.census.gov/construction/bps/definitions.html
[methods]: https://www.census.gov/construction/bps/methodology.html
[faqs]: https://www.census.gov/construction/bps/faqs.html
[current]: https://www.census.gov/construction/bps/current.html
[history]: https://www.census.gov/construction/bps/historical.html
[schedule]: https://www.census.gov/construction/bps/schedule.html
[annual]: https://www.census.gov/construction/bps/annual.html
[news]: https://www.census.gov/construction/bps/announcements.html
[fileroot]: https://www2.census.gov/econ/bps/
[county]: https://www2.census.gov/econ/bps/County/
[islands]: https://www2.census.gov/econ/bps/Island%20Areas/
[layout]: https://www2.census.gov/econ/bps/Documentation/cntyasc.pdf
[footnotes]: https://www.census.gov/construction/bps/xls/footnote2025.xlsx
[map]: https://www.census.gov/construction/bps/visualizations/statemap/index.html
[apilead]: https://www.census.gov/data/developers/data-sets/building-permits.html
[apiterms]: https://www.census.gov/data/developers/about/terms-of-service.html
[sample]: https://www2.census.gov/econ/bps/County/co2025a.txt
[preceding]: https://www2.census.gov/econ/bps/County/co2015a.txt
[correction]: https://www2.census.gov/econ/bps/County/co2022aupdatednotice.txt
[policy]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/about/policies/open-gov.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
